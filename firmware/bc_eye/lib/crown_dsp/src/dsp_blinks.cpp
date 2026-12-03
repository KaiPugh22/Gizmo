#include "dsp_blinks.h"

#include <math.h>

#include "dsp_filters.h"
#include "dsp_math.h"
#include "dsp_peaks.h"
#include "dsp_window.h"  // MAX_SAMPLE_RATE

namespace dsp {
namespace {

// 30 s of noise window, plus the 2 s slot and the step's own slice, is what the next step
// can still reach back for. The laptop trims its history to the same span.
constexpr float HISTORY_SECONDS = 33.0f;
constexpr float NOISE_SECONDS = 30.0f;
constexpr float SLICE_SECONDS = 4.0f;  // buffer_seconds: the stretch a step judges
constexpr float MOTION_HALF_WINDOW_S = 0.4f;
constexpr float QUIET_SLICE_S = 0.5f;  // _quiet_mad's slices

constexpr uint32_t HISTORY_MAX = (uint32_t)(HISTORY_SECONDS * MAX_SAMPLE_RATE) + 16;
constexpr uint32_t SLICE_MAX = (uint32_t)(SLICE_SECONDS * MAX_SAMPLE_RATE) + 16;
constexpr uint32_t NOISE_MAX = (uint32_t)(NOISE_SECONDS * MAX_SAMPLE_RATE) + 16;
constexpr uint32_t PAD = 64;  // the detection cascade pads 15 either side

// One arena, used in turn inside a single step(): the 30 s noise pass, then the gyro's
// bias median, then the three 4 s detection signals. Never two at once, which is the only
// reason this is one allocation and not three.
constexpr uint32_t SLICE_STRIDE = SLICE_MAX + 2 * PAD;
constexpr uint32_t ARENA = NOISE_MAX + 2 * PAD > 3 * SLICE_STRIDE ? NOISE_MAX + 2 * PAD
                                                                  : 3 * SLICE_STRIDE;
constexpr uint32_t GYRO_MAX = 1664;  // 31 s at the IMU's 52 Hz

float g_arena[ARENA];
// The two side signals, 1 uV per count. Keeping these rather than four channels is free:
// the filter is linear, so filtering AF7 and TP9 and subtracting is the same as
// subtracting and filtering, and nothing downstream wants the channels on their own.
int16_t g_hist_l[HISTORY_MAX];
int16_t g_hist_r[HISTORY_MAX];

float g_gyro_t[GYRO_MAX];
int16_t g_gyro[3][GYRO_MAX];  // 0.1 deg/s per count

float g_slice_mad[96];   // one MAD per half-second slice of the noise window
float g_slice_buf[256];  // one slice, reorderable, for that MAD
float g_motion_buf[256];  // the rotation samples around one event, for their median

uint16_t g_peaks[PEAKS_MAX];
uint16_t g_tall[PEAKS_MAX_TALL];
float g_heights[PEAKS_MAX_TALL];
uint16_t g_kept[PEAKS_MAX_TALL];

int16_t to_i16(float v) {
  if (v > 32767.0f) {
    return 32767;
  }
  if (v < -32768.0f) {
    return -32768;
  }
  return (int16_t)lrintf(v);
}

// numpy's percentile with linear interpolation, which is its default. Reorders `v`.
float percentile(float *v, uint32_t n, float q) {
  if (n == 0) {
    return 0.0f;
  }
  if (n == 1) {
    return v[0];
  }
  for (uint32_t i = 1; i < n; i++) {
    const float x = v[i];
    int32_t j = (int32_t)i - 1;
    while (j >= 0 && v[j] > x) {
      v[j + 1] = v[j];
      j--;
    }
    v[j + 1] = x;
  }
  const double pos = (double)q * (double)(n - 1);
  const uint32_t lo = (uint32_t)pos;
  const uint32_t hi = lo + 1 < n ? lo + 1 : lo;
  const double frac = pos - (double)lo;
  return (float)((double)v[lo] * (1.0 - frac) + (double)v[hi] * frac);
}

// A noise floor a blink train cannot inflate: the 25th percentile of the MAD of
// consecutive half-second slices. A few slices holding blinks do not move it, whereas the
// MAD of the whole buffer drifts up when blinks fill a quarter of it.
float quiet_mad(const float *x, uint32_t n, float sample_rate) {
  uint32_t span = (uint32_t)(QUIET_SLICE_S * sample_rate);
  if (span < 8) {
    span = 8;
  }
  if (span > sizeof(g_slice_buf) / sizeof(g_slice_buf[0])) {
    span = sizeof(g_slice_buf) / sizeof(g_slice_buf[0]);
  }
  if (n < 2u * span) {
    const uint32_t take = n < span ? n : span;
    for (uint32_t i = 0; i < take; i++) {
      g_slice_buf[i] = x[i];
    }
    return mad_inplace(g_slice_buf, take);
  }
  uint32_t slices = n / span;
  const uint32_t cap = sizeof(g_slice_mad) / sizeof(g_slice_mad[0]);
  if (slices > cap) {
    slices = cap;
  }
  for (uint32_t k = 0; k < slices; k++) {
    for (uint32_t i = 0; i < span; i++) {
      g_slice_buf[i] = x[k * span + i];
    }
    g_slice_mad[k] = mad_inplace(g_slice_buf, span);
  }
  return percentile(g_slice_mad, slices, 0.25f);
}

float pearson(const float *a, const float *b, uint32_t n) {
  if (n < 2) {
    return NAN;
  }
  double sa = 0.0, sb = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    sa += a[i];
    sb += b[i];
  }
  const double ma = sa / (double)n, mb = sb / (double)n;
  double num = 0.0, va = 0.0, vb = 0.0;
  for (uint32_t i = 0; i < n; i++) {
    const double da = (double)a[i] - ma, db = (double)b[i] - mb;
    num += da * db;
    va += da * da;
    vb += db * db;
  }
  if (va <= 0.0 || vb <= 0.0) {
    return NAN;  // a flat side: numpy gives nan here too, and the test rejects it
  }
  return (float)(num / sqrt(va * vb));
}

}  // namespace

const char *blink_reject_name(BlinkReject reason) {
  switch (reason) {
    case BLINK_REJECT_NOT_POSITIVE: return "one side not positive";
    case BLINK_REJECT_TOO_SMALL: return "one side too small";
    case BLINK_REJECT_OPPOSITE: return "sides opposite";
    case BLINK_REJECT_RAILING: return "railing";
    case BLINK_REJECT_UNEQUAL: return "sides unequal";
    case BLINK_REJECT_TOO_FAST: return "too fast (pop)";
    case BLINK_REJECT_TOO_SLOW: return "too slow";
    case BLINK_REJECT_TOO_SHORT: return "too short";
    case BLINK_REJECT_SHAPE: return "sides disagree in shape";
    case BLINK_REJECT_RIPPLE: return "ripple of the previous blink";
    case BLINK_REJECT_HEAD_MOTION: return "head motion";
    case BLINK_REJECT_COUNT: break;
  }
  return "?";
}

bool BlinkStream::begin(float sample_rate) {
  filters_ = dsp_filter_set(sample_rate);
  if (filters_ == nullptr || filters_->detect.sections == 0) {
    return false;
  }
  sample_rate_ = sample_rate;
  capacity_ = (uint32_t)(HISTORY_SECONDS * sample_rate) + 8;
  if (capacity_ > HISTORY_MAX) {
    capacity_ = HISTORY_MAX;
  }
  reset();
  return true;
}

void BlinkStream::reset() {
  written_ = 0;
  step_ = -1;
  start_ = 0.0f;
  have_noise_ = false;
  noise_slot_ = -1;
  noise_d_ = noise_l_ = noise_r_ = 0.0f;
  gyro_n_ = 0;
  have_bias_ = false;
  judged_n_ = 0;
  have_last_ = false;
  count_ = 0;
  long_count_ = 0;
  for (uint8_t i = 0; i < BLINK_REJECT_COUNT; i++) {
    rejections_[i] = 0;
  }
}

void BlinkStream::push(float af7, float af8, float tp9, float tp10) {
  if (capacity_ == 0) {
    return;
  }
  const uint32_t at = written_ % capacity_;
  g_hist_l[at] = to_i16(af7 - tp9);
  g_hist_r[at] = to_i16(af8 - tp10);
  written_++;
}

void BlinkStream::push_gyro(float t, float gx, float gy, float gz) {
  const uint32_t at = gyro_n_ % GYRO_MAX;
  g_gyro_t[at] = t;
  g_gyro[0][at] = to_i16(gx * 10.0f);
  g_gyro[1][at] = to_i16(gy * 10.0f);
  g_gyro[2][at] = to_i16(gz * 10.0f);
  gyro_n_++;
}

void BlinkStream::noise(float *d, float *left, float *right) const {
  if (d) {
    *d = noise_d_;
  }
  if (left) {
    *left = noise_l_;
  }
  if (right) {
    *right = noise_r_;
  }
}

float BlinkStream::rate_per_minute(float now) const {
  const float span = now > 1e-6f ? now : 1e-6f;
  return (float)count_ / (span / 60.0f);
}

namespace {

// numpy's searchsorted over t_i = i / fs, which is what the laptop's timestamps are once
// both sides are fed a uniform clock. Computed from the estimate and then walked, because
// one sample either way shifts a 4 s window and with it every filtered value in it.
uint32_t first_at_or_after(double t, double fs) {
  int64_t i = (int64_t)ceil(t * fs);
  if (i < 0) {
    i = 0;
  }
  while (i > 0 && (double)(i - 1) / fs >= t) {
    i--;
  }
  while ((double)i / fs < t) {
    i++;
  }
  return (uint32_t)i;
}

uint32_t first_after(double t, double fs) {
  int64_t i = (int64_t)floor(t * fs) + 1;
  if (i < 0) {
    i = 0;
  }
  while (i > 0 && (double)(i - 1) / fs > t) {
    i--;
  }
  while ((double)i / fs <= t) {
    i++;
  }
  return (uint32_t)i;
}

}  // namespace

// Quiet-time noise over 30 s, refreshed at each absolute NOISE_SLOT_S boundary. The
// estimate for slot k covers the 30 s before k * NOISE_SLOT_S; lo:hi is the detection
// slice, the fallback in the first seconds.
void BlinkStream::update_noise(float until, uint32_t lo, uint32_t hi) {
  const double fs = sample_rate_;
  const int32_t slot = (int32_t)floor((double)until / DSP_NOISE_SLOT_S);
  const uint32_t oldest = written_ > capacity_ ? written_ - capacity_ : 0;

  if (slot != noise_slot_) {
    const double end = (double)slot * DSP_NOISE_SLOT_S;
    uint32_t a = first_at_or_after(end - (double)NOISE_SECONDS, fs);
    uint32_t b = first_after(end, fs);
    if (a < oldest) {
      a = oldest;
    }
    if (b > written_) {
      b = written_;
    }
    if (b > a && b - a >= (uint32_t)(4.0f * sample_rate_) && measure_noise(a, b)) {
      have_noise_ = true;
      noise_slot_ = slot;
    }
  }

  if (!have_noise_) {
    // The first seconds: no 30 s window to estimate from, so the detection slice stands
    // in for it. The laptop does the same, and stops as soon as a slot succeeds.
    measure_noise(lo, hi);
  }
}

// The three quiet-time MADs over [a, b): the left side, the right side, and their mean.
//
// Three passes over one buffer rather than three buffers, which is what makes a 30 s
// window affordable: the filter is linear, so averaging the two raw sides and filtering
// that gives the same answer as filtering each and averaging.
bool BlinkStream::measure_noise(uint32_t a, uint32_t b) {
  if (b <= a) {
    return false;
  }
  uint32_t n = b - a;
  if (n > NOISE_MAX) {
    a = b - NOISE_MAX;
    n = NOISE_MAX;
  }
  for (uint8_t which = 0; which < 3; which++) {
    for (uint32_t i = 0; i < n; i++) {
      const uint32_t at = (a + i) % capacity_;
      const float l = (float)g_hist_l[at];
      const float r = (float)g_hist_r[at];
      g_arena[i] = which == 0 ? l : (which == 1 ? r : 0.5f * (l + r));
    }
    if (!filtfilt_padded(filters_->detect, g_arena, n, ARENA)) {
      return false;
    }
    const float value = quiet_mad(g_arena, n, sample_rate_);
    if (which == 0) {
      noise_l_ = value;
    } else if (which == 1) {
      noise_r_ = value;
    } else {
      noise_d_ = value;
    }
  }
  return true;
}

// The gyro's resting bias: the median of each axis over the 30 s up to `until`. The
// rotation speed is then the norm of the deviation from it, which is what a head turn
// shows up in. False when there is not enough gyro to judge, which turns the test off.
bool BlinkStream::motion_bias(float until) {
  have_bias_ = false;
  if (gyro_n_ < 8) {
    return false;
  }
  const uint32_t oldest = gyro_n_ > GYRO_MAX ? gyro_n_ - GYRO_MAX : 0;
  uint32_t count = 0;
  for (uint32_t i = oldest; i < gyro_n_; i++) {
    const float t = g_gyro_t[i % GYRO_MAX];
    if (t > until - 30.0f && t <= until) {
      count++;
    }
  }
  if (count < 8) {
    return false;
  }
  for (uint8_t axis = 0; axis < 3; axis++) {
    uint32_t k = 0;
    for (uint32_t i = oldest; i < gyro_n_ && k < ARENA; i++) {
      const uint32_t at = i % GYRO_MAX;
      const float t = g_gyro_t[at];
      if (t > until - 30.0f && t <= until) {
        g_arena[k++] = (float)g_gyro[axis][at] * 0.1f;
      }
    }
    bias_[axis] = median_inplace(g_arena, k);
  }
  have_bias_ = true;
  return true;
}

// The median rotation speed within +/-0.4 s of an event. Resting is 1-3 deg/s; a
// deliberate head turn is 30 and more.
float BlinkStream::motion_near(float t) const {
  if (!have_bias_) {
    return 0.0f;
  }
  const uint32_t oldest = gyro_n_ > GYRO_MAX ? gyro_n_ - GYRO_MAX : 0;
  const uint32_t cap = sizeof(g_motion_buf) / sizeof(g_motion_buf[0]);
  uint32_t k = 0;
  for (uint32_t i = oldest; i < gyro_n_ && k < cap; i++) {
    const uint32_t at = i % GYRO_MAX;
    const float ts = g_gyro_t[at];
    if (ts < t - MOTION_HALF_WINDOW_S || ts >= t + MOTION_HALF_WINDOW_S) {
      continue;
    }
    float sum = 0.0f;
    for (uint8_t axis = 0; axis < 3; axis++) {
      const float d = (float)g_gyro[axis][at] * 0.1f - bias_[axis];
      sum += d * d;
    }
    g_motion_buf[k++] = sqrtf(sum);
  }
  if (k == 0) {
    return 0.0f;
  }
  return median_inplace(g_motion_buf, k);
}

uint8_t BlinkStream::step(Blink *out, uint8_t cap) {
  uint8_t written = 0;
  if (filters_ == nullptr || written_ == 0 || cap == 0) {
    return 0;
  }
  const double fs = sample_rate_;
  const uint32_t oldest = written_ > capacity_ ? written_ - capacity_ : 0;
  const double newest_t = (double)(written_ - 1) / fs;

  if (step_ < 0) {
    // Past the filter's start-up edge, on the absolute grid: what a step sees then
    // depends neither on how the signal was chunked nor on when the stream started.
    const double t0 = (double)oldest / fs;
    step_ = (int32_t)ceil((t0 + 0.5) / DSP_COMMIT_STEP_S);
    start_ = (float)((double)step_ * DSP_COMMIT_STEP_S);
  }

  while (written < cap) {
    const double step_end = (double)(step_ + 1) * DSP_COMMIT_STEP_S;
    const double until = step_end + DSP_RF_SETTLE_S;
    if (until > newest_t) {
      break;
    }
    if (gyro_n_ > 0) {
      const double gyro_newest = (double)g_gyro_t[(gyro_n_ - 1) % GYRO_MAX];
      if (gyro_newest < until && newest_t - gyro_newest < DSP_GYRO_WAIT_S) {
        break;  // this step's gyro has not arrived yet
      }
    }

    uint32_t hi = first_after(until, fs);
    uint32_t lo = first_at_or_after(until - (double)SLICE_SECONDS, fs);
    if (hi > written_) {
      hi = written_;
    }
    if (lo < oldest) {
      lo = oldest;
    }
    const uint32_t min_n = (uint32_t)(0.5f * sample_rate_);
    if (hi <= lo || hi - lo < min_n) {
      // A gap in the signal: nothing to judge here. Skip to just before the step whose
      // slice reaches the next sample.
      int32_t next = step_ + 1;
      if (hi < written_) {
        const int32_t jump =
            (int32_t)floor(((double)hi / fs - DSP_RF_SETTLE_S) / DSP_COMMIT_STEP_S) - 1;
        if (jump > next) {
          next = jump;
        }
      }
      step_ = next;
      continue;
    }

    uint8_t found = 0;
    run_step(lo, hi, out + written, (uint8_t)(cap - written), found);
    written = (uint8_t)(written + found);
    step_++;
  }

  // Keep only the peaks judged in the last ~2 s.
  const float judged_floor = (float)((double)step_ * DSP_COMMIT_STEP_S - 2.0);
  uint8_t kept = 0;
  for (uint8_t i = 0; i < judged_n_; i++) {
    if (judged_[i] >= judged_floor) {
      judged_[kept++] = judged_[i];
    }
  }
  judged_n_ = kept;
  return written;
}

bool BlinkStream::run_step(uint32_t lo, uint32_t hi, Blink *out, uint8_t cap,
                           uint8_t &written) {
  written = 0;
  const double fs = sample_rate_;
  const double step_end = (double)(step_ + 1) * DSP_COMMIT_STEP_S;
  const double until = step_end + DSP_RF_SETTLE_S;
  uint32_t n = hi - lo;
  if (n > SLICE_MAX) {
    lo = hi - SLICE_MAX;
    n = SLICE_MAX;
  }

  // Noise and the gyro bias first, both of which borrow the arena, then the detection
  // signals, which keep it for the rest of this step.
  update_noise((float)until, lo, hi);
  motion_bias((float)until);

  float *dl = g_arena;
  float *dr = g_arena + SLICE_STRIDE;
  float *d = g_arena + 2 * SLICE_STRIDE;
  for (uint32_t i = 0; i < n; i++) {
    const uint32_t at = (lo + i) % capacity_;
    dl[i] = (float)g_hist_l[at];
    dr[i] = (float)g_hist_r[at];
  }
  if (!filtfilt_padded(filters_->detect, dl, n, SLICE_STRIDE) ||
      !filtfilt_padded(filters_->detect, dr, n, SLICE_STRIDE)) {
    return false;
  }
  for (uint32_t i = 0; i < n; i++) {
    d[i] = 0.5f * (dl[i] + dr[i]);
  }

  const float thr = DSP_RF_MIN_D_UV > DSP_RF_MAD_MULTIPLIER * noise_d_
                        ? DSP_RF_MIN_D_UV
                        : DSP_RF_MAD_MULTIPLIER * noise_d_;
  const float half_floor = 0.5f * DSP_RF_MIN_D_UV;
  const float thr_l = half_floor > 3.0f * noise_l_ ? half_floor : 3.0f * noise_l_;
  const float thr_r = half_floor > 3.0f * noise_r_ ? half_floor : 3.0f * noise_r_;

  float distance = (float)(uint32_t)(DSP_RF_MIN_INTERVAL_S * sample_rate_);
  if (distance < 1.0f) {
    distance = 1.0f;
  }
  uint32_t lag = (uint32_t)(DSP_RF_MAX_LAG_S * sample_rate_);
  if (lag < 1) {
    lag = 1;
  }

#if !DSP_RF_POSITIVE_ONLY
#error "positive_only off would score on |d|, which needs a buffer this build does not have"
#endif
  // Eyes roll up when the lids close (Bell's phenomenon), which drives the forehead
  // positive against the ears. Counting only positive-going events also stops the
  // opposite-going rebound lobe of a fast blink being counted as a second blink.
  const float *score = d;

  const uint16_t maxima = local_maxima(score, n, g_peaks, PEAKS_MAX);
  uint16_t n_tall = 0;
  for (uint16_t i = 0; i < maxima && n_tall < PEAKS_MAX_TALL; i++) {
    if (score[g_peaks[i]] >= thr) {
      g_heights[n_tall] = score[g_peaks[i]];
      g_tall[n_tall++] = g_peaks[i];
    }
  }
  if (n_tall == 0) {
    return true;
  }
  const uint16_t n_kept =
      select_by_distance(g_tall, g_heights, n_tall, distance, g_kept, PEAKS_MAX_TALL);

  // Only this step's own stretch, re-reading COMMIT_OVERLAP_S of already-judged signal
  // because the filter's edge can move a peak between steps.
  const double w_lo_t = (double)start_ > (double)step_ * DSP_COMMIT_STEP_S - DSP_COMMIT_OVERLAP_S
                            ? (double)start_
                            : (double)step_ * DSP_COMMIT_STEP_S - DSP_COMMIT_OVERLAP_S;

  // The laptop tests this step's peaks against a snapshot of the judged times taken
  // before the step, not against one it is extending as it goes. It cannot matter here -
  // find_peaks keeps peaks a quarter of a second apart and JUDGE_TOL_S is 0.15 - but
  // there is no reason for the two to differ in principle.
  const uint8_t judged_before = judged_n_;

  for (uint16_t k = 0; k < n_kept; k++) {
    const uint32_t idx = g_tall[g_kept[k]];
    // In double for the comparisons: float32 resolves 8 us at a hundred seconds, and
    // these edges are exact multiples of 50 ms.
    const double t_exact = (double)(lo + idx) / fs;
    const float t_event = (float)t_exact;
    if (t_exact < w_lo_t || t_exact >= step_end) {
      continue;
    }
    // A peak within JUDGE_TOL_S of one already judged is the same peak seen again.
    bool seen = false;
    for (uint8_t i = 0; i < judged_before; i++) {
      if (fabs(t_exact - (double)judged_[i]) < DSP_JUDGE_TOL_S) {
        seen = true;
        break;
      }
    }
    if (seen) {
      continue;
    }
    if (judged_n_ < sizeof(judged_) / sizeof(judged_[0])) {
      judged_[judged_n_++] = t_event;
    }

    const uint32_t a = idx > lag ? idx - lag : 0;
    const uint32_t b = idx + lag + 1 < n ? idx + lag + 1 : n;
    float p_left = dl[a], p_right = dr[a];
    for (uint32_t i = a; i < b; i++) {
      if (dl[i] > p_left) {
        p_left = dl[i];
      }
      if (dr[i] > p_right) {
        p_right = dr[i];
      }
    }

    if (p_left <= 0.0f || p_right <= 0.0f) {
      rejections_[BLINK_REJECT_NOT_POSITIVE]++;
      continue;
    }
    if (fabsf(p_left) < thr_l || fabsf(p_right) < thr_r) {
      rejections_[BLINK_REJECT_TOO_SMALL]++;
      continue;
    }
    const float big = fabsf(p_left) > fabsf(p_right) ? fabsf(p_left) : fabsf(p_right);
    const float small = fabsf(p_left) > fabsf(p_right) ? fabsf(p_right) : fabsf(p_left);
    if (big > DSP_RF_MAX_UV) {
      rejections_[BLINK_REJECT_RAILING]++;
      continue;
    }
    const float symmetry = small / big;
    if (symmetry < DSP_RF_MIN_SIDE_SYMMETRY) {
      rejections_[BLINK_REJECT_UNEQUAL]++;
      continue;
    }

    // How long the deflection holds above half its own peak.
    const float floor_uv = fabsf(d[idx]) * 0.5f;
    uint32_t d_lo = idx, d_hi = idx;
    while (d_lo > 0 && fabsf(d[d_lo - 1]) >= floor_uv) {
      d_lo--;
    }
    while (d_hi + 1 < n && fabsf(d[d_hi + 1]) >= floor_uv) {
      d_hi++;
    }
    const float duration = (float)(d_hi - d_lo + 1) / sample_rate_;
    if (duration < DSP_RF_MIN_WIDTH_S) {
      rejections_[BLINK_REJECT_TOO_FAST]++;
      continue;
    }
    if (duration > DSP_RF_MAX_DURATION_S) {
      rejections_[BLINK_REJECT_TOO_SLOW]++;
      continue;
    }
    const uint32_t c_lo = d_lo > 8 ? d_lo - 8 : 0;
    const uint32_t c_hi = d_hi + 8 < n ? d_hi + 8 : n;
    if (c_hi - c_lo < 8) {
      rejections_[BLINK_REJECT_TOO_SHORT]++;
      continue;
    }
    const float corr = pearson(dl + c_lo, dr + c_lo, c_hi - c_lo);
    if (!isfinite(corr) || corr < DSP_RF_MIN_SIDE_CORRELATION) {
      rejections_[BLINK_REJECT_SHAPE]++;
      continue;
    }

    const float amplitude = 0.5f * (fabsf(p_left) + fabsf(p_right));

    // The 0.3 Hz high-pass leaves a long blink a rebound ripple about 0.3 s later at
    // roughly half the amplitude, which reads as a second blink. A weaker event this
    // soon after a stronger one is that ripple.
    bool have_before = false;
    float before_t = 0.0f, before_amp = 0.0f;
    if (written > 0) {
      have_before = true;
      before_t = out[written - 1].t;
      before_amp = out[written - 1].amplitude_uv;
    } else if (have_last_) {
      have_before = true;
      before_t = last_t_;
      before_amp = last_amplitude_;
    }
    if (have_before && t_event - before_t > 0.0f &&
        t_event - before_t < DSP_RF_RIPPLE_WINDOW_S &&
        amplitude < DSP_RF_RIPPLE_RATIO * before_amp) {
      rejections_[BLINK_REJECT_RIPPLE]++;
      continue;
    }

    const float rotation = motion_near(t_event);
    if (rotation > DSP_RF_MAX_MOTION_DPS) {
      rejections_[BLINK_REJECT_HEAD_MOTION]++;
      continue;
    }

    const float margin_l = fabsf(p_left) / thr_l;
    const float margin_r = fabsf(p_right) / thr_r;
    const float margin = margin_l < margin_r ? margin_l : margin_r;
    const float capped = margin / 2.0f < 1.0f ? margin / 2.0f : 1.0f;
    const float confidence =
        clampf(0.4f * capped + 0.3f * symmetry + 0.3f * (corr > 0.0f ? corr : 0.0f), 0.0f, 1.0f);

    if (written < cap) {
      Blink &blink = out[written];
      blink.t = t_event;
      blink.long_blink = duration >= DSP_RF_LONG_BLINK_S;
      blink.amplitude_uv = amplitude;
      blink.duration_s = duration;
      blink.left_uv = p_left;
      blink.right_uv = p_right;
      blink.correlation = corr;
      blink.symmetry = symmetry;
      blink.confidence = confidence;
      blink.motion_dps = rotation;
      written++;
      count_++;
      if (blink.long_blink) {
        long_count_++;
      }
      have_last_ = true;
      last_t_ = t_event;
      last_amplitude_ = amplitude;
    }
  }
  return true;
}

void DoubleBlinkTracker::reset() {
  pending_ = false;
  count_ = 0;
}

bool DoubleBlinkTracker::push(const Blink &b, Blink *first, Blink *second) {
  const bool had = pending_;
  const Blink prev = held_;
  held_ = b;
  pending_ = true;
  if (!had) {
    return false;
  }
  const float gap = b.t - prev.t;
  const float a = fabsf(prev.amplitude_uv);
  const float c = fabsf(b.amplitude_uv);
  const float big = a > c ? a : c;
  const float match = big > 1e-9f ? (a < c ? a : c) / big : 0.0f;
  if (gap >= DSP_RF_DOUBLE_MIN_GAP_S && gap <= DSP_RF_DOUBLE_MAX_GAP_S &&
      match >= DSP_RF_DOUBLE_MIN_MATCH) {
    pending_ = false;  // consumed, so a triple is one double and a fresh single
    count_++;
    if (first) {
      *first = prev;
    }
    if (second) {
      *second = b;
    }
    return true;
  }
  return false;
}

}  // namespace dsp
