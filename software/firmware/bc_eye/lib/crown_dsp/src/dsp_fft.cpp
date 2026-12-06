#include "dsp_fft.h"

#include <math.h>

#if defined(CROWN_DSP_CMSIS)
#include <arm_math.h>
#endif

namespace dsp {
namespace {

// Twiddles for the largest transform, built once. A transform of size n < FFT_MAX reads
// the same table with a stride, so there is only ever one of these.
float g_cos[FFT_MAX / 2];
float g_sin[FFT_MAX / 2];
bool g_ready = false;

void build_twiddles() {
  if (g_ready) {
    return;
  }
  for (uint16_t k = 0; k < FFT_MAX / 2; k++) {
    const double angle = -2.0 * M_PI * (double)k / (double)FFT_MAX;
    g_cos[k] = (float)cos(angle);
    g_sin[k] = (float)sin(angle);
  }
  g_ready = true;
}

}  // namespace

namespace {
bool is_power_of_two(uint16_t n) { return n >= 2 && (n & (uint16_t)(n - 1)) == 0; }
}  // namespace

bool fft(float *re, float *im, uint16_t n) {
  if (!is_power_of_two(n) || n > FFT_MAX) {
    return false;
  }
  build_twiddles();

  // Bit-reversal permutation.
  for (uint16_t i = 1, j = 0; i < n; i++) {
    uint16_t bit = n >> 1;
    for (; j & bit; bit >>= 1) {
      j ^= bit;
    }
    j |= bit;
    if (i < j) {
      float t = re[i];
      re[i] = re[j];
      re[j] = t;
      t = im[i];
      im[i] = im[j];
      im[j] = t;
    }
  }

  for (uint16_t half = 1; half < n; half <<= 1) {
    // W_(2*half)^k == table[k * FFT_MAX / (2*half)]; 2*half always divides FFT_MAX here.
    const uint16_t stride = (uint16_t)(FFT_MAX / (2u * half));
    for (uint16_t start = 0; start < n; start += (uint16_t)(half << 1)) {
      for (uint16_t k = 0; k < half; k++) {
        const uint16_t t = (uint16_t)(k * stride);
        const float wr = g_cos[t];
        const float wi = g_sin[t];
        const uint16_t a = (uint16_t)(start + k);
        const uint16_t b = (uint16_t)(a + half);
        const float xr = re[b] * wr - im[b] * wi;
        const float xi = re[b] * wi + im[b] * wr;
        re[b] = re[a] - xr;
        im[b] = im[a] - xi;
        re[a] += xr;
        im[a] += xi;
      }
    }
  }
  return true;
}


void unpack_rfft(const float *packed, uint16_t n, float *re, float *im) {
  const uint16_t half = (uint16_t)(n / 2);
  // The first complex sample packs the two values that have no imaginary part: the DC
  // bin and Nyquist. CMSIS's own comment for it is "pack first and last sample of the
  // frequency domain together".
  const float dc = packed[0];
  const float nyquist = packed[1];
  for (uint16_t k = 1; k < half; k++) {
    re[k] = packed[2 * k];
    im[k] = packed[2 * k + 1];
  }
  re[0] = dc;
  im[0] = 0.0f;
  re[half] = nyquist;
  im[half] = 0.0f;
  // The upper half by conjugate symmetry, so this leaves what fft() would have left.
  for (uint16_t k = 1; k < half; k++) {
    re[n - k] = re[k];
    im[n - k] = -im[k];
  }
}

#if defined(CROWN_DSP_CMSIS)

// CMSIS-DSP, linked from the prebuilt libarm_cortexM4lf_math.a that ships with
// framework-cmsis. Arm Limited, Apache-2.0.

namespace {

// One instance per size the pipeline asks for: 64, 128 and 256.
struct RfftSlot {
  uint16_t n;
  arm_rfft_fast_instance_f32 inst;
  bool ready;
};
RfftSlot g_slots[3] = {{64, {}, false}, {128, {}, false}, {256, {}, false}};

arm_rfft_fast_instance_f32 *instance_for(uint16_t n) {
  for (RfftSlot &slot : g_slots) {
    if (slot.n != n) {
      continue;
    }
    if (!slot.ready) {
      if (arm_rfft_fast_init_f32(&slot.inst, n) != ARM_MATH_SUCCESS) {
        return nullptr;
      }
      slot.ready = true;
    }
    return &slot.inst;
  }
  return nullptr;
}

float g_dst[FFT_MAX];

}  // namespace

bool real_fft(const float *x, uint16_t n, float *re, float *im) {
  if (!is_power_of_two(n) || n > FFT_MAX) {
    return false;
  }
  arm_rfft_fast_instance_f32 *inst = instance_for(n);
  if (inst == nullptr) {
    // No instance for this size: the portable transform still has one.
    for (uint16_t i = 0; i < n; i++) {
      re[i] = x[i];
      im[i] = 0.0f;
    }
    return fft(re, im, n);
  }

  // arm_rfft_fast_f32 uses its input as scratch, so `re` is both: the caller is allowed
  // to alias the two, and welch_psd does, which keeps this to one extra buffer.
  if (x != re) {
    for (uint16_t i = 0; i < n; i++) {
      re[i] = x[i];
    }
  }
  arm_rfft_fast_f32(inst, re, g_dst, 0);
  unpack_rfft(g_dst, n, re, im);
  return true;
}

#else

bool real_fft(const float *x, uint16_t n, float *re, float *im) {
  for (uint16_t i = 0; i < n; i++) {
    re[i] = x[i];
    im[i] = 0.0f;
  }
  return fft(re, im, n);
}

#endif  // CROWN_DSP_CMSIS

}  // namespace dsp
