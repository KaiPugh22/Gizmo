// Runs the board's own DSP over a recording on the laptop, so it can be compared against
// the pipeline it was ported from.
//
// Nothing in crown_dsp touches Arduino, which is the point: the same translation units that
// run on the nRF52840 compile here, and software/utilities/check_dsp.py diffs this program's output
// against crown's. It is the only check the reading pipeline can get before the board
// exists.
//
//   make && ./dsp_check --csv ../../../../recordings/<run>/eeg.csv --rate 256
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "dsp_baseline.h"
#include "dsp_blinks.h"
#include "dsp_cards.h"
#include "dsp_features.h"
#include "dsp_pipeline.h"
#include "dsp_quality.h"

namespace {

constexpr uint32_t MAX_SAMPLES = 400000;
constexpr uint32_t MAX_GYRO = 40000;
float g_samples[MAX_SAMPLES][dsp::MAX_CHANNELS];
char g_names[dsp::MAX_CHANNELS][16];
const char *g_name_ptr[dsp::MAX_CHANNELS];

// The gyro, for the blink detector's head-motion test. Times are relative to the first
// EEG sample, because that is the clock the board's own samples are counted on - and
// float32 cannot hold a unix timestamp to better than a couple of minutes.
float g_gyro_t[MAX_GYRO];
float g_gyro[MAX_GYRO][3];
uint32_t g_gyro_n = 0;

// The CSV the recorder writes: "t,TP9,AF7,AF8,TP10" and one row per sample.
uint32_t load_csv(const char *path, uint8_t &channels) {
  FILE *f = fopen(path, "r");
  if (!f) {
    fprintf(stderr, "dsp_check: cannot open %s\n", path);
    exit(2);
  }
  char line[512];
  if (!fgets(line, sizeof(line), f)) {
    fprintf(stderr, "dsp_check: %s is empty\n", path);
    exit(2);
  }
  channels = 0;
  char *save = nullptr;
  char *tok = strtok_r(line, ",\r\n", &save);  // the timestamp column
  tok = strtok_r(nullptr, ",\r\n", &save);
  while (tok && channels < dsp::MAX_CHANNELS) {
    snprintf(g_names[channels], sizeof(g_names[0]), "%s", tok);
    g_name_ptr[channels] = g_names[channels];
    channels++;
    tok = strtok_r(nullptr, ",\r\n", &save);
  }

  uint32_t n = 0;
  while (fgets(line, sizeof(line), f) && n < MAX_SAMPLES) {
    save = nullptr;
    tok = strtok_r(line, ",\r\n", &save);  // t, deliberately ignored: see --rate
    bool ok = true;
    for (uint8_t c = 0; c < channels; c++) {
      tok = strtok_r(nullptr, ",\r\n", &save);
      if (!tok) {
        ok = false;
        break;
      }
      g_samples[n][c] = strtof(tok, nullptr);
    }
    if (ok) {
      n++;
    }
  }
  fclose(f);
  return n;
}

// imu.csv: "t,accel_x,accel_y,accel_z,gyro_x,gyro_y,gyro_z". Only the gyro is read; the
// movement the card uses comes from the accelerometer and is zeroed here on purpose, so
// the two sides are comparing the blink path and not the IMU plumbing.
void load_gyro(const char *path, double t0) {
  FILE *f = fopen(path, "r");
  if (!f) {
    return;  // no IMU for this recording: the head-motion test is simply off
  }
  char line[512];
  if (!fgets(line, sizeof(line), f)) {
    fclose(f);
    return;
  }
  int col[3] = {-1, -1, -1};
  int at = 0;
  char *save = nullptr;
  for (char *tok = strtok_r(line, ",\r\n", &save); tok; tok = strtok_r(nullptr, ",\r\n", &save)) {
    if (!strcmp(tok, "gyro_x")) col[0] = at;
    if (!strcmp(tok, "gyro_y")) col[1] = at;
    if (!strcmp(tok, "gyro_z")) col[2] = at;
    at++;
  }
  if (col[0] < 0 || col[1] < 0 || col[2] < 0) {
    fclose(f);
    return;
  }
  while (fgets(line, sizeof(line), f) && g_gyro_n < MAX_GYRO) {
    double values[8] = {0};
    int n = 0;
    save = nullptr;
    for (char *tok = strtok_r(line, ",\r\n", &save); tok && n < 8;
         tok = strtok_r(nullptr, ",\r\n", &save)) {
      values[n++] = strtod(tok, nullptr);
    }
    if (n <= col[2]) {
      continue;
    }
    g_gyro_t[g_gyro_n] = (float)(values[0] - t0);
    for (uint8_t a = 0; a < 3; a++) {
      g_gyro[g_gyro_n][a] = (float)values[col[a]];
    }
    g_gyro_n++;
  }
  fclose(f);
}

// The first timestamp in a CSV, so the gyro can be put on the same relative clock.
double first_timestamp(const char *path) {
  FILE *f = fopen(path, "r");
  if (!f) {
    return 0.0;
  }
  char line[512];
  double t = 0.0;
  if (fgets(line, sizeof(line), f) && fgets(line, sizeof(line), f)) {
    t = strtod(line, nullptr);
  }
  fclose(f);
  return t;
}

}  // namespace

int main(int argc, char **argv) {
  const char *csv = nullptr;
  float rate = 256.0f;
  // The Muse's own ADC rail, which is what config.yaml carries. The board passes the
  // ADS1299's instead; see src/config.h.
  float saturation = DSP_SATURATION_UV;
  float baseline_seconds = DSP_BASELINE_SECONDS;
  bool session = false;
  const char *imu = nullptr;

  for (int i = 1; i < argc; i++) {
    if (!strcmp(argv[i], "--csv") && i + 1 < argc) {
      csv = argv[++i];
    } else if (!strcmp(argv[i], "--rate") && i + 1 < argc) {
      rate = strtof(argv[++i], nullptr);
    } else if (!strcmp(argv[i], "--saturation") && i + 1 < argc) {
      saturation = strtof(argv[++i], nullptr);
    } else if (!strcmp(argv[i], "--baseline-seconds") && i + 1 < argc) {
      baseline_seconds = strtof(argv[++i], nullptr);
    } else if (!strcmp(argv[i], "--session")) {
      session = true;
    } else if (!strcmp(argv[i], "--imu") && i + 1 < argc) {
      imu = argv[++i];
    } else {
      fprintf(stderr,
              "usage: dsp_check --csv FILE [--rate HZ] [--saturation UV]\n"
              "                 [--baseline-seconds S] [--session] [--imu FILE]\n");
      return 2;
    }
  }
  if (!csv) {
    fprintf(stderr, "dsp_check: --csv is required\n");
    return 2;
  }

  uint8_t channels = 0;
  const uint32_t n = load_csv(csv, channels);
  if (n == 0 || channels == 0) {
    fprintf(stderr, "dsp_check: no samples\n");
    return 2;
  }

  static dsp::Pipeline pipeline;
  if (!pipeline.begin(g_name_ptr, channels, rate, saturation)) {
    fprintf(stderr, "dsp_check: no filter coefficients for %g Hz\n", (double)rate);
    return 2;
  }

  // The blink detector wants the four montage channels by name, in its own order.
  int row[4] = {-1, -1, -1, -1};
  static const char *WANT[4] = {"AF7", "AF8", "TP9", "TP10"};
  for (uint8_t w = 0; w < 4; w++) {
    for (uint8_t c = 0; c < channels; c++) {
      if (!strcmp(g_name_ptr[c], WANT[w])) {
        row[w] = c;
      }
    }
  }
  const bool can_blink = row[0] >= 0 && row[1] >= 0 && row[2] >= 0 && row[3] >= 0;
  static dsp::BlinkStream blinks;
  static dsp::DoubleBlinkTracker doubles;
  if (can_blink && !blinks.begin(rate)) {
    fprintf(stderr, "dsp_check: no detection-band coefficients for %g Hz\n", (double)rate);
    return 2;
  }
  if (imu) {
    load_gyro(imu, first_timestamp(csv));
  }
  uint32_t gyro_at = 0;

  // Same header as the recorder's bands.csv, so the two diff column by column.
  printf("t,accepted,reject_reason,quality");
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    printf(",abs_%s", DSP_BAND_NAMES[b]);
  }
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    printf(",rel_%s", DSP_BAND_NAMES[b]);
  }
  for (uint8_t c = 0; c < channels; c++) {
    printf(",q_%s", g_name_ptr[c]);
  }
  for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
    for (uint8_t c = 0; c < channels; c++) {
      printf(",abs_%s_%s", DSP_BAND_NAMES[b], g_name_ptr[c]);
    }
  }
  printf("\n");

  static dsp::BaselineCollector collector;
  static dsp::BaselineStats baseline;
  static dsp::FeatureAccumulator features;
  collector.begin(channels);
  bool baseline_done = false;
  float first_window_t = -1.0f;

  dsp::Window w;
  dsp::Event events[8];
  uint8_t n_events = 0;
  for (uint32_t i = 0; i < n; i++) {
    // The gyro goes in first, as the laptop's pipeline does: a step that judged a window
    // with no gyro in it would read a turning head as a still one.
    if (can_blink) {
      const float now = (float)i / rate;
      while (gyro_at < g_gyro_n && g_gyro_t[gyro_at] <= now) {
        blinks.push_gyro(g_gyro_t[gyro_at], g_gyro[gyro_at][0], g_gyro[gyro_at][1],
                         g_gyro[gyro_at][2]);
        gyro_at++;
      }
      blinks.push(g_samples[i][row[0]], g_samples[i][row[1]], g_samples[i][row[2]],
                  g_samples[i][row[3]]);
      dsp::Blink found[8];
      const uint8_t got = blinks.step(found, 8);
      for (uint8_t k = 0; k < got; k++) {
        printf("@blink %.9g %d %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g\n", (double)found[k].t,
               found[k].long_blink ? 1 : 0, (double)found[k].amplitude_uv,
               (double)found[k].duration_s, (double)found[k].left_uv, (double)found[k].right_uv,
               (double)found[k].correlation, (double)found[k].symmetry,
               (double)found[k].confidence, (double)found[k].motion_dps);
        dsp::Blink first, second;
        if (doubles.push(found[k], &first, &second)) {
          printf("@double %.9g %.9g\n", (double)first.t, (double)second.t);
        }
      }
    }
    pipeline.push(g_samples[i]);
    while (pipeline.window_ready()) {
      if (!pipeline.compute(w, events, 8, n_events)) {
        continue;
      }
      char reason[32];
      dsp::reject_detail(w, reason, sizeof(reason));
      printf("%.6f,%d,%s,%.3f", (double)w.t_end, w.accepted ? 1 : 0, reason,
             (double)w.overall_quality());
      for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
        printf(",%.5f", (double)w.mean_absolute(b));
      }
      for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
        printf(",%.5f", (double)w.mean_relative(b));
      }
      for (uint8_t c = 0; c < channels; c++) {
        printf(",%.3f", (double)w.quality[c].score);
      }
      for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
        for (uint8_t c = 0; c < channels; c++) {
          printf(",%.5f", (double)w.absolute[b][c]);
        }
      }
      printf("\n");

      if (!session) {
        continue;
      }
      if (first_window_t < 0.0f) {
        first_window_t = w.t_end;
      }
      if (!baseline_done) {
        collector.add(w);
        if (w.t_end - first_window_t >= baseline_seconds) {
          baseline_done = true;
          if (!collector.finalize(baseline)) {
            // A recording too short or too dirty for a baseline is an answer, not a
            // reason to stop: keep printing windows so the per-window comparison still
            // covers the whole file, and say so at the end.
            fprintf(stderr, "# baseline failed: %u clean windows, needs %d\n",
                    (unsigned)collector.accepted(), DSP_BASELINE_MIN_WINDOWS);
            session = false;
            continue;
          }
          features.begin(baseline);
          fprintf(stderr, "# baseline %u windows over %.1f s\n", (unsigned)baseline.n_windows,
                  (double)baseline.seconds);
        }
      } else {
        features.add(w);
      }
    }
  }

  if (session && baseline.valid) {
    dsp::StateFeatures f;
    if (!features.finalize(f, 0.0f, 0.0f)) {
      fprintf(stderr, "# no clean windows in the reading\n");
      return 0;  // the windows are all printed; there was simply no reading in them
    }

    // Lines starting with @ are for software/utilities/check_dsp.py, which compares every one of them
    // against crown's own baseline and features over the same windows. Full precision:
    // the point is to catch a median or a MAD that is subtly wrong, and %.6g would hide
    // exactly that.
    printf("@baseline %u %.9g\n", (unsigned)baseline.n_windows, (double)baseline.seconds);
    for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
      for (uint8_t c = 0; c < channels; c++) {
        printf("@blmed %s %s %.9g %.9g %.9g\n", DSP_BAND_NAMES[b], g_name_ptr[c],
               (double)baseline.median_log10.v[b][c], (double)baseline.mad_log10.v[b][c],
               (double)baseline.median_relative.v[b][c]);
      }
    }
    printf("@features %.9g %u %u %s\n", (double)f.stability, (unsigned)f.n_windows,
           (unsigned)f.n_rejected, DSP_BAND_NAMES[f.dominant_band]);
    for (uint8_t b = 0; b < DSP_BAND_COUNT; b++) {
      printf("@feat %s %.9g %.9g %.9g %.9g %.9g\n", DSP_BAND_NAMES[b], (double)f.change_db[b],
             (double)f.relative_change_db[b], (double)f.z[b], (double)f.relative[b],
             (double)f.spread_db[b]);
      for (uint8_t c = 0; c < channels; c++) {
        printf("@perch %s %s %.9g\n", DSP_BAND_NAMES[b], g_name_ptr[c],
               (double)f.per_channel_db[b][c]);
      }
    }

    dsp::Reading reading;
    if (dsp::choose_card(f, reading)) {
      printf("@scores %.9g %.9g %.9g %.9g %.9g %.9g\n",
             (double)reading.scores[dsp::SUIT_CUPS], (double)reading.scores[dsp::SUIT_SWORDS],
             (double)reading.scores[dsp::SUIT_PENTACLES], (double)reading.scores[dsp::SUIT_WANDS],
             (double)reading.margin_db, (double)reading.draw_probability);
      printf("@card %u %d %d\n", reading.card.deck_index(), reading.card.reversed ? 1 : 0,
             reading.card.major ? 1 : 0);
    }

    char line[256];
    f.summary_line(line, sizeof(line));
    fprintf(stderr, "# %s\n", line);
    f.quality_note(line, sizeof(line));
    fprintf(stderr, "# %s\n", line);
    if (reading.valid) {
      fprintf(stderr, "# card: %s\n# %s\n", reading.display, reading.explanation);
    }
  }
  if (can_blink) {
    fprintf(stderr, "# blinks %u (%u long), doubles %u, rate %.1f/min\n",
            (unsigned)blinks.count(), (unsigned)blinks.long_count(), (unsigned)doubles.count(),
            (double)blinks.rate_per_minute((float)n / rate));
    float nd = 0, nl = 0, nr = 0;
    blinks.noise(&nd, &nl, &nr);
    fprintf(stderr, "# blink noise d %.2f uV, left %.2f, right %.2f\n", (double)nd, (double)nl,
            (double)nr);
    for (uint8_t r = 0; r < dsp::BLINK_REJECT_COUNT; r++) {
      const uint32_t c = blinks.rejections((dsp::BlinkReject)r);
      if (c) {
        fprintf(stderr, "#   %-28s %u\n", dsp::blink_reject_name((dsp::BlinkReject)r),
                (unsigned)c);
      }
    }
  }
  return 0;
}
