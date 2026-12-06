// Checks the board's FFT path against the portable one, without an ARM in the room.
//
// real_fft() on the board is CMSIS-DSP's arm_rfft_fast_f32 plus unpack_rfft(). The
// library itself is Arm's and tested; what is ours is the unpacking, and that is the one
// piece the check_dsp.py diff cannot see, because the host builds the portable path.
//
// So: take the portable complex FFT as the reference, pack its result the way CMSIS
// documents arm_rfft_fast_f32's output, hand that to unpack_rfft(), and require the two
// to agree bin for bin - including the conjugate-symmetric upper half.
//
//   make fft_check && ./fft_check

#include <math.h>
#include <stdio.h>

#include <initializer_list>

#include "dsp_fft.h"

namespace {

bool check(uint16_t n) {
  float re[dsp::FFT_MAX], im[dsp::FFT_MAX];
  float ref_re[dsp::FFT_MAX], ref_im[dsp::FFT_MAX];
  float packed[dsp::FFT_MAX];

  // Something with content in every bin, DC and Nyquist included.
  for (uint16_t i = 0; i < n; i++) {
    const double t = (double)i / (double)n;
    ref_re[i] = (float)(0.7 + sin(2.0 * M_PI * 3.0 * t) + 0.4 * cos(2.0 * M_PI * 11.0 * t) +
                        0.2 * ((i % 2) ? 1.0 : -1.0));
    ref_im[i] = 0.0f;
  }
  if (!dsp::fft(ref_re, ref_im, n)) {
    printf("n=%u: portable fft refused\n", n);
    return false;
  }

  // CMSIS's layout: X[0] and X[n/2] packed into the first complex sample, then pairs.
  const uint16_t half = (uint16_t)(n / 2);
  packed[0] = ref_re[0];
  packed[1] = ref_re[half];
  for (uint16_t k = 1; k < half; k++) {
    packed[2 * k] = ref_re[k];
    packed[2 * k + 1] = ref_im[k];
  }

  dsp::unpack_rfft(packed, n, re, im);

  float worst = 0.0f;
  for (uint16_t k = 0; k < n; k++) {
    const float dr = fabsf(re[k] - ref_re[k]);
    const float di = fabsf(im[k] - ref_im[k]);
    if (dr > worst) worst = dr;
    if (di > worst) worst = di;
  }
  // Pure data movement, so this has to be exact.
  printf("n=%-4u worst bin error %.3g  %s\n", n, (double)worst, worst == 0.0f ? "ok" : "FAIL");
  return worst == 0.0f;
}

}  // namespace

int main() {
  bool ok = true;
  for (uint16_t n : {64, 128, 256}) {
    ok = check(n) && ok;
  }
  // And the fallback path, which is what this host build's real_fft() actually is.
  float x[64], re[64], im[64], ref_re[64], ref_im[64];
  for (uint16_t i = 0; i < 64; i++) {
    x[i] = ref_re[i] = (float)sin(0.3 * i) + 0.5f;
    ref_im[i] = 0.0f;
  }
  dsp::fft(ref_re, ref_im, 64);
  dsp::real_fft(x, 64, re, im);
  float worst = 0.0f;
  for (uint16_t k = 0; k < 64; k++) {
    worst = fmaxf(worst, fmaxf(fabsf(re[k] - ref_re[k]), fabsf(im[k] - ref_im[k])));
  }
  printf("real_fft fallback vs fft: worst %.3g  %s\n", (double)worst,
         worst == 0.0f ? "ok" : "FAIL");
  ok = ok && worst == 0.0f;

  printf("%s\n", ok ? "all ok" : "FAILED");
  return ok ? 0 : 1;
}
